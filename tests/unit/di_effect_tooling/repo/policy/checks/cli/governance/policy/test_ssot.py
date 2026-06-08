"""Tests for di_effect_tooling.repo.policy.checks.cli.governance.policy.authority.ssot."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.governance.policy.authority.ssot as module

# ============================================================================
# Private Helpers
# ============================================================================


def _policy_file(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _runbook_registry(root: Path, text: str) -> None:
    path = root / 'docs/guides/reference/runbook-registry.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_default_and_fallback(tmp_path: Path) -> None:
    _policy_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/sample_policy.py',
        '_DEFAULT_FOO = "bar"\npayload = load_toml_policy_strict(env_key="X", default_rel=path, fallback="x")',
    )
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert len(issues) == 2
    assert any('private default constants' in item for item in issues)
    assert any('fallback keyword usage' in item for item in issues)


def test_collect_issues_flags_strict_module_get_fallback(tmp_path: Path) -> None:
    _policy_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/runtime_spec/model.py',
        "raw_args = entry.get('args', None)\n",
    )
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert any('implicit default via dict.get' in item for item in issues)


def test_collect_issues_flags_hardcoded_mcp_profile_literal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _policy_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py',
        "profile = 'agentic-memory'\n",
    )
    monkeypatch.setattr(
        module,
        '_build_mcp_profile_literal_pattern',
        lambda _root: module.re.compile(r"['\"](agentic-memory|docs-memory)['\"]"),
    )
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert any('hardcoded MCP profile literal' in item for item in issues)


def test_collect_issues_flags_loader_derived_module_scope_assignment(tmp_path: Path) -> None:
    _policy_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/demo.py',
        'def _load_module_state():\n    return object()\n_MODULE_STATE = _load_module_state()\nCHECK_HINT = _MODULE_STATE.check_hint',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any('_MODULE_STATE' in item for item in issues)
    assert any('CHECK_HINT' in item for item in issues)
    assert any(
        'module-scope loader-derived assignment creates a second truth' in item for item in issues
    )


def test_collect_issues_flags_loader_derived_module_scope_collector_binding(tmp_path: Path) -> None:
    _policy_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/demo.py',
        'def _load_module_state():\n    return object()\n_MODULE_STATE = _load_module_state()\n_COLLECTOR = bind_governed_issue_collector(rel_roots=_MODULE_STATE.repo_python_scope_roots)',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any('_COLLECTOR' in item for item in issues)


def test_collect_issues_flags_loader_derived_test_fixture_assignment(tmp_path: Path) -> None:
    _policy_file(
        tmp_path,
        'tests/unit/di_effect_tooling/repo/policy/checks/surfaces/demo_support.py',
        'def get_guidance_hint():\n    return "hint"\nGUIDANCE_HINT = get_guidance_hint()',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any(
        'tests/unit/di_effect_tooling/repo/policy/checks/surfaces/demo_support.py:3' in item
        for item in issues
    )
    assert any('GUIDANCE_HINT' in item for item in issues)


def test_collect_issues_flags_loader_derived_contract_assignment(tmp_path: Path) -> None:
    _policy_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/contracts/demo.py',
        'def _load_policy_payload():\n    return {}\n_POLICY_PAYLOAD = _load_policy_payload()\nCONTRACT_ROWS = _POLICY_PAYLOAD["rows"]',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any('_POLICY_PAYLOAD' in item for item in issues)
    assert any('CONTRACT_ROWS' in item for item in issues)


def test_collect_issues_flags_loader_derived_quality_assignment(tmp_path: Path) -> None:
    _policy_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/quality/demo.py',
        'def _load_policy_payload():\n    return {}\n_POLICY_PAYLOAD = _load_policy_payload()\nQUALITY_ROWS = _POLICY_PAYLOAD["rows"]',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any('repo/policy/checks/quality/demo.py:3' in item for item in issues)
    assert any('QUALITY_ROWS' in item for item in issues)


def test_collect_issues_flags_loader_derived_compat_assignment(tmp_path: Path) -> None:
    _policy_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability/demo.py',
        'def _load_policy_payload():\n    return {}\n_POLICY_PAYLOAD = _load_policy_payload()\nCOMPAT_ROWS = _POLICY_PAYLOAD["rows"]',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any('repo/python_portability/demo.py:3' in item for item in issues)
    assert any('COMPAT_ROWS' in item for item in issues)


def test_collect_issues_allows_function_scope_loader_usage(tmp_path: Path) -> None:
    _policy_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/demo.py',
        'def _load_module_state():\n    return object()\ndef collect_hint():\n    module_state = _load_module_state()\n    return module_state.check_hint',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_registered_ssot_check_ids(tmp_path: Path) -> None:
    _runbook_registry(
        tmp_path,
        '# Runbook Registry\n\n| ID | Command |\n| -- | ------- |\n| SSOT-01 | `di-effect docs check content doc-anchors` |\n',
    )
    _policy_file(tmp_path, 'README.md', 'Run [SSOT-01](docs/guides/reference/runbook-registry.md).')

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert not any('unregistered SSOT check id' in item for item in issues)


def test_collect_issues_flags_unregistered_ssot_check_ids(tmp_path: Path) -> None:
    unregistered_id = 'SSOT-' + '99'
    _runbook_registry(
        tmp_path,
        '# Runbook Registry\n\n| ID | Command |\n| -- | ------- |\n| SSOT-01 | `di-effect docs check content doc-anchors` |\n',
    )
    _policy_file(
        tmp_path,
        'README.md',
        f'Do not invent [{unregistered_id}](docs/guides/reference/runbook-registry.md).',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any(f'unregistered SSOT check id {unregistered_id}' in item for item in issues)
