"""Tests for policy step-builder scope mutation helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING

import pytest

import di_effect_tooling.repo.policy.catalog.step_builder.scope as module
import di_effect_tooling.repo.policy.scope.text_targets as policy_text_targets
from di_effect_tooling.repo.policy.catalog.step_builder.request import _PolicyStepBuildRequest
from tests._tooling_reporting_support import capture_emit_lines

if TYPE_CHECKING:
    from di_effect_tooling.repo.policy.catalog.model.context import PolicyStepContext

# ============================================================================
# Tests
# ============================================================================


def test_changed_governance_target_file_does_not_force_command_literal_scope(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    emitted = capture_emit_lines(monkeypatch, module)
    monkeypatch.setattr(policy_text_targets, 'should_inline_targets', lambda _targets: False)
    context: PolicyStepContext = {
        'deptry_command': ['deptry'],
        'non_semantic_naming_command': ['non-semantic-naming'],
        'semantic_identifier_review_command': ['semantic-identifier-review'],
        'doc_redirect_mapping_duplication_command': ['doc-redirect-mapping-duplication'],
        'package_metadata_policy_command': ['package-metadata-policy'],
        'json_rendering_command': ['json-rendering'],
        'changed_scope_guidance_command': ['changed-scope-guidance'],
        'agent_harness_trigger_applicability_command': ['agent-harness-trigger-applicability'],
        'command_literals_command': ['command-literals'],
        'tool_stack_drift_command': ['tool-stack-drift'],
        'cross_platform_portability_command': ['cross-platform-portability'],
    }
    request = _PolicyStepBuildRequest(
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=['packages/demo/src/demo.py', 'docs/demo.md'],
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

    module._apply_changed_governance_scope_commands(context, request)  # noqa: SLF001

    assert context['command_literals_command'] == [
        'command-literals',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
    ]
    assert '--targets-file' in context['package_metadata_policy_command']
    assert '--targets-file' in context['non_semantic_naming_command']
    assert '--changed-only' in context['agent_harness_trigger_applicability_command']
    assert '--targets-file' in context['agent_harness_trigger_applicability_command']
    assert any('Changed target list too long' in line for line in emitted)
