"""Tests for agent guide reference-label validation wiring."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.control_plane.checks.guidance.guide as guide_module
from di_effect_tooling.repo.runtime.markdown.reference_labels import CanonicalTargetLabel
from di_effect_tooling.repo.runtime.markdown.reference_labels import ReferenceLabelPolicy
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_collect_semantic_reference_label_issues_rejects_raw_machine_authority_labels() -> None:
    policy = ReferenceLabelPolicy(
        generic_labels=frozenset({'source'}),
        suggested_role_labels=('authority',),
        archive_path_segments=frozenset({'archive'}),
        canonical_target_label_path_globs=('AGENTS.md',),
        canonical_target_labels=(
            CanonicalTargetLabel(
                target_path='docs/_meta/agent_manifest.json',
                labels=('agent manifest',),
            ),
            CanonicalTargetLabel(
                target_path='docs/_meta/agent_directives/command_plane_convergence.json',
                labels=('command-plane directive JSON',),
            ),
        ),
    )
    documents = {
        'AGENTS.md': (
            '# Agent Entry Points\n\n'
            '- Machine-readable agent manifest: '
            '[docs/_meta/agent_manifest.json](docs/_meta/agent_manifest.json)\n'
            '- Active directive payload: '
            '[docs/_meta/agent_directives/command_plane_convergence.json]'
            '[directive-command-plane]\n'
            '\n'
            '[directive-command-plane]: '
            'docs/_meta/agent_directives/command_plane_convergence.json\n'
        ),
    }

    issues = guide_module._collect_semantic_reference_label_issues(  # noqa: SLF001
        documents,
        policy,
    )

    assert issues == [
        'AGENTS.md:3: replace link label "docs/_meta/agent_manifest.json" for target '
        '"docs/_meta/agent_manifest.json" with "agent manifest"',
        'AGENTS.md:4: replace link label '
        '"docs/_meta/agent_directives/command_plane_convergence.json" for target '
        '"docs/_meta/agent_directives/command_plane_convergence.json" with '
        '"command-plane directive JSON"',
    ]


def test_canonical_target_label_policy_reports_missing_guide_contract_target() -> None:
    guide_policy = TestNamespace(
        RULES_ROOT_AUTHORITY_ROWS=(
            TestNamespace(paths=('docs/_meta',), path_labels=('Doc metadata',)),
        ),
        RULES_ROOT_PLACEMENT_ROWS=(),
        AGENT_GUIDE_AUTHORITY_ROWS=(),
        AGENT_GUIDE_REQUIRED_READING_ROWS=(),
        AGENT_RULES_ROLE_ROWS=(),
        GUIDELINE_ROLE_ROWS=(),
        AIASSISTANT_RULES_ROLE_ROWS=(),
    )
    reference_policy = ReferenceLabelPolicy(
        generic_labels=frozenset({'source'}),
        suggested_role_labels=('authority',),
        archive_path_segments=frozenset({'archive'}),
        canonical_target_labels=(),
    )

    issues = guide_module.collect_canonical_target_label_policy_issues(
        guide_policy,
        reference_policy,
    )

    assert issues == [
        'rules_root.authority_rows: canonical target-label policy is missing target '
        "'docs/_meta' for label 'Doc metadata'"
    ]


def test_canonical_target_label_policy_reports_missing_guide_contract_label() -> None:
    guide_policy = TestNamespace(
        RULES_ROOT_AUTHORITY_ROWS=(),
        RULES_ROOT_PLACEMENT_ROWS=(
            TestNamespace(
                surface_path='rules/guidelines/',
                surface_label='Guideline Split Documents',
            ),
        ),
        AGENT_GUIDE_AUTHORITY_ROWS=(),
        AGENT_GUIDE_REQUIRED_READING_ROWS=(),
        AGENT_RULES_ROLE_ROWS=(),
        GUIDELINE_ROLE_ROWS=(),
        AIASSISTANT_RULES_ROLE_ROWS=(),
    )
    reference_policy = ReferenceLabelPolicy(
        generic_labels=frozenset({'source'}),
        suggested_role_labels=('authority',),
        archive_path_segments=frozenset({'archive'}),
        canonical_target_labels=(
            CanonicalTargetLabel(
                target_path='rules/guidelines',
                labels=('Guidelines Index',),
            ),
        ),
    )

    issues = guide_module.collect_canonical_target_label_policy_issues(
        guide_policy,
        reference_policy,
    )

    assert issues == [
        'rules_root.placement_rows: canonical target-label policy for target '
        "'rules/guidelines' is missing label 'Guideline Split Documents'"
    ]
