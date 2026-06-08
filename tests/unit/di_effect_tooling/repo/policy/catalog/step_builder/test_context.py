"""Tests for policy step-builder context assembly."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.catalog.step_builder.context as module
from di_effect_tooling.repo.policy.catalog.step_builder.request import _PolicyStepBuildRequest
from di_effect_tooling.repo.policy.scope.targets import _requires_full_module_layout_scan
from di_effect_tooling.repo.runtime.commands.checks.governance.repo import (
    build_repo_governance_check_command,
)

# ============================================================================
# Tests
# ============================================================================


def test_module_layout_policy_changes_require_full_layout_scan() -> None:
    assert _requires_full_module_layout_scan(['rules/lint/module_layout.schema.json'])
    assert _requires_full_module_layout_scan(
        [
            (
                'packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/'
                'normalization/control.py'
            )
        ]
    )
    assert not _requires_full_module_layout_scan(['tests/unit/test_demo.py'])


def test_layout_context_promotes_changed_run_to_full_for_module_layout_policy_change(
    tmp_path: Path,
) -> None:
    request = _PolicyStepBuildRequest(
        changed_only=True,
        base='origin/dev',
        head='HEAD',
        root=tmp_path,
        changed_files=['rules/lint/module_layout.schema.json'],
        docs_scoped_files=None,
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={},
        policy_mode='changed',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )

    context = module._build_layout_context(  # noqa: SLF001
        request,
        env_get_bool=lambda _name, default: default,
    )

    assert '--changed-only' not in context['module_layout_command']
    assert '--no-cache' not in context['module_layout_command']
    assert '--changed-only' not in context['governed_python_command']
    assert '--changed-only' not in context['python_blank_lines_command']
    assert context['module_layout_env'] == {'DI_EFFECT_MODULE_LAYOUT_FULL': '1'}


def test_operational_context_declares_agent_harness_trigger_applicability_command(
    tmp_path: Path,
) -> None:
    request = _PolicyStepBuildRequest(
        changed_only=False,
        base=None,
        head=None,
        root=tmp_path,
        changed_files=None,
        docs_scoped_files=None,
        docs_changed_only=False,
        mypy_changed_only=False,
        cli_changed_only=False,
        flags={},
        policy_mode='full',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )

    context = module._build_operational_command_context(request)  # noqa: SLF001

    assert context['agent_harness_trigger_applicability_command'] == (
        build_repo_governance_check_command('agent-harness-trigger-applicability')
    )
