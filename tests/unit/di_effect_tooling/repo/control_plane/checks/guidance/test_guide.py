"""Tests for agent guide contract link extraction."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import patch

import di_effect_tooling.repo.control_plane.checks.guidance.agent_rules_taxonomy as agent_rules_module
import di_effect_tooling.repo.control_plane.checks.guidance.aiassistant_rules_taxonomy as aiassistant_rules_module
import di_effect_tooling.repo.control_plane.checks.guidance.guide as module
import di_effect_tooling.repo.control_plane.checks.guidance.guideline_taxonomy as taxonomy_module
from di_effect_tooling.repo.runtime.markdown.reference_labels import CanonicalTargetLabel
from di_effect_tooling.repo.runtime.markdown.reference_labels import ReferenceLabelPolicy
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _coverage(path: str, **overrides: object) -> TestNamespace:
    values = {
        'subject': 'repo.kernel',
        'contracts': ('rules/README.md',),
        'transition': 'rule edit -> guide check',
        'evidence': ('di-effect control-plane check guide',),
        'stop': 'missing contract',
    }
    values.update(overrides)
    return TestNamespace(surface_path=path, **values)


def _ontology(*coverages: TestNamespace) -> TestNamespace:
    return TestNamespace(
        surface_roles=tuple(TestNamespace(path=coverage.surface_path) for coverage in coverages),
        surface_coverages=coverages,
    )


def _rule_policy(*surface_paths: str) -> TestNamespace:
    return TestNamespace(
        RULE_SURFACE_CONTRACTS=tuple(TestNamespace(path=path) for path in surface_paths),
    )


def _guideline_policy(**overrides: object) -> TestNamespace:
    values = {
        'GUIDELINE_INDEX_PATHS': ('rules/guidelines/README.md',),
        'GUIDELINE_DECISION_PATHS': ('rules/guidelines/decision/quick-reference.md',),
        'GUIDELINE_METADATA_PATHS': ('rules/guidelines/metadata/document-metadata.md',),
        'GUIDELINE_REFERENCE_PATHS': ('rules/guidelines/reference/glossary.md',),
        'GUIDELINE_BUNDLE_SOURCE_PATHS': (
            'rules/guidelines/decision/quick-reference.md',
            'rules/guidelines/reference/glossary.md',
            'rules/guidelines/metadata/document-metadata.md',
        ),
        'GUIDELINE_MAX_INDEX_LINES': 10,
        'GUIDELINE_MAX_DECISION_LINES': 5,
        'GUIDELINE_MAX_METADATA_LINES': 10,
        'GUIDELINE_MAX_REFERENCE_LINES': 10,
        'GUIDELINE_ROUTE_STEPS': (
            TestNamespace(step='Decide', paths=('rules/guidelines/decision/quick-reference.md',)),
            TestNamespace(step='Lookup', paths=('rules/guidelines/reference/glossary.md',)),
        ),
    }
    values.update(overrides)
    return TestNamespace(**values)


def _agent_rules_policy(**overrides: object) -> TestNamespace:
    values = {
        'AGENT_RULES_ENTRYPOINT_PATHS': ('rules/agents/agents.md',),
        'AGENT_RULES_PROTOCOL_PATHS': ('rules/agents/protocol/autonomy.md',),
        'AGENT_RULES_DIRECTIVE_PATHS': ('rules/agents/directives/active.md',),
        'AGENT_RULES_MAX_ENTRYPOINT_LINES': 20,
        'AGENT_RULES_MAX_PROTOCOL_LINES': 5,
        'AGENT_RULES_MAX_DIRECTIVE_LINES': 5,
    }
    values.update(overrides)
    return TestNamespace(**values)


def _aiassistant_rules_policy(**overrides: object) -> TestNamespace:
    values = {
        'AIASSISTANT_RULES_INDEX_PATHS': ('.aiassistant/rules/README.md',),
        'AIASSISTANT_RULES_BASELINE_PATHS': ('.aiassistant/rules/repo-baseline.md',),
        'AIASSISTANT_RULES_REVIEW_PATHS': ('.aiassistant/rules/self-review.md',),
        'AIASSISTANT_RULES_SCOPED_PATHS': (
            '.aiassistant/rules/python-implementation.md',
            '.aiassistant/rules/docs-governance.md',
        ),
        'AIASSISTANT_RULES_MAX_INDEX_LINES': 20,
        'AIASSISTANT_RULES_MAX_BASELINE_LINES': 20,
        'AIASSISTANT_RULES_MAX_REVIEW_LINES': 20,
        'AIASSISTANT_RULES_MAX_SCOPED_LINES': 5,
        'AIASSISTANT_RULES_REQUIRED_MARKERS': ('thin adapter', 'AGENTS.md'),
        'AIASSISTANT_RULES_FORBIDDEN_MARKERS': ('Preserve removed-runtime compatibility',),
    }
    values.update(overrides)
    return TestNamespace(**values)


# ============================================================================
# Tests
# ============================================================================


def test_check_section_targets_resolves_reference_style_links() -> None:
    text = (
        '# Agent Guide\n'
        '\n'
        '## Required Reading (SSOT-first)\n'
        '\n'
        '1. [rules/README.md](../README.md)\n'
        '1. [docs/guides/reference/autonomous-execution.md][ref-1]\n'
        '\n'
        '[ref-1]: ../../docs/guides/reference/autonomous-execution.md\n'
    )

    issues = module._check_section_targets(  # noqa: SLF001
        rel_path='rules/agents/agents.md',
        text=text,
        section='Required Reading (SSOT-first)',
        expected=(
            'rules/README.md',
            'docs/guides/reference/autonomous-execution.md',
        ),
    )

    assert issues == []


def test_check_section_markers_scopes_required_markers_to_section() -> None:
    text = (
        '# Rules System\n'
        '\n'
        '## Tao Alignment\n'
        '\n'
        'tao -> subject -> contract\n'
        '\n'
        '## Coverage Contract\n'
        '\n'
        '| Axis | Required Resolution |\n'
        '| --- | --- |\n'
        '| Subject | Owner |\n'
    )

    issues = module._check_section_markers(  # noqa: SLF001
        rel_path='rules/README.md',
        text=text,
        section='Tao Alignment',
        markers=('tao -> subject -> contract',),
    )

    assert issues == []


def test_check_section_markers_reports_missing_marker_in_section() -> None:
    text = (
        '# Rules System\n'
        '\n'
        '## Tao Alignment\n'
        '\n'
        'tao -> subject -> contract\n'
        '\n'
        '## Coverage Contract\n'
        '\n'
        '| Axis | Required Resolution |\n'
        '| --- | --- |\n'
        '| Subject | Owner |\n'
    )

    issues = module._check_section_markers(  # noqa: SLF001
        rel_path='rules/README.md',
        text=text,
        section='Coverage Contract',
        markers=('Transition',),
    )

    assert issues == ["rules/README.md#Coverage Contract missing required marker 'Transition'"]


def test_check_section_markers_unescapes_markdown_literals() -> None:
    text = (
        '# Rules System\n'
        '\n'
        '## Coverage Contract\n'
        '\n'
        'Surface matrix references docs/\\_meta/ as the machine metadata surface.\n'
    )

    issues = module._check_section_markers(  # noqa: SLF001
        rel_path='rules/README.md',
        text=text,
        section='Coverage Contract',
        markers=('docs/_meta/',),
    )

    assert issues == []


def test_check_max_heading_level_reports_deep_headings() -> None:
    text = '# Rules\n\n## Contract\n\n#### Too Deep\n'

    issues = module._check_max_heading_level(  # noqa: SLF001
        rel_path='rules/example.md',
        text=text,
        max_level=3,
    )

    assert issues == ['rules/example.md:5 heading "Too Deep" uses level 4; max is 3']


def test_check_duplicate_headings_reports_same_level_duplicate() -> None:
    text = '# Rules\n\n## Contract\n\n## Contract\n\n### Local\n\n### Local\n'

    issues = module._check_duplicate_headings(  # noqa: SLF001
        rel_path='rules/example.md',
        text=text,
    )

    assert issues == [
        'rules/example.md:5 duplicates heading "Contract" first declared at line 3',
        'rules/example.md:9 duplicates heading "Local" first declared at line 7',
    ]


def test_heading_checks_ignore_fenced_code() -> None:
    text = '# Rules\n\n```python\n#### Not A Heading\n# =========\n# =========\n```\n'

    assert (
        module._check_max_heading_level(  # noqa: SLF001
            rel_path='rules/example.md',
            text=text,
            max_level=3,
        )
        == []
    )
    assert (
        module._check_duplicate_headings(  # noqa: SLF001
            rel_path='rules/example.md',
            text=text,
        )
        == []
    )


def test_check_rules_root_coverage_matrix_compares_repo_ontology() -> None:
    ontology = _ontology(_coverage('rules'))
    text = (
        '# Rules System\n'
        '\n'
        '## Coverage Contract\n'
        '\n'
        '<!-- repoos:surface-coverage:start -->\n'
        '| Surface | Subject | Contract | Transition | Evidence | Stop |\n'
        '| --- | --- | --- | --- | --- | --- |\n'
        '| rules | repo.kernel | rules/README.md | rule edit -> guide check | '
        'di-effect control-plane check guide | missing contract |\n'
        '<!-- repoos:surface-coverage:end -->\n'
    )

    with patch.object(module, 'load_repo_ontology_strict', return_value=ontology):
        issues = module._check_rules_root_coverage_matrix(  # noqa: SLF001
            root=Path('/repo'),
            text=text,
        )

    assert issues == []


def test_check_rules_root_coverage_matrix_unescapes_markdown_literals() -> None:
    ontology = _ontology(
        _coverage(
            'system',
            contracts=('system/tao.md',),
            transition='OpenSpec change -> task/* worktree -> closeout',
        ),
        _coverage(
            'docs/_meta',
            subject='repo.docs',
            contracts=('docs/_meta/contracts.toml',),
            transition='DocOS metadata edit -> docs artifact control',
            evidence=('di-effect docs artifacts control --check',),
            stop='metadata drift',
        ),
    )
    text = (
        '# Rules System\n'
        '\n'
        '## Coverage Contract\n'
        '\n'
        '<!-- repoos:surface-coverage:start -->\n'
        '| Surface | Subject | Contract | Transition | Evidence | Stop |\n'
        '| --- | --- | --- | --- | --- | --- |\n'
        '| system | repo.kernel | system/tao.md | OpenSpec change -> task/\\* worktree -> closeout | '
        'di-effect control-plane check guide | missing contract |\n'
        '| docs/\\_meta | repo.docs | docs/\\_meta/contracts.toml | '
        'DocOS metadata edit -> docs artifact control | '
        'di-effect docs artifacts control --check | metadata drift |\n'
        '<!-- repoos:surface-coverage:end -->\n'
    )

    with patch.object(module, 'load_repo_ontology_strict', return_value=ontology):
        issues = module._check_rules_root_coverage_matrix(  # noqa: SLF001
            root=Path('/repo'),
            text=text,
        )

    assert issues == []


def test_check_rules_root_coverage_matrix_reports_drift() -> None:
    ontology = _ontology(_coverage('rules'))
    text = (
        '# Rules System\n'
        '\n'
        '## Coverage Contract\n'
        '\n'
        '<!-- repoos:surface-coverage:start -->\n'
        '| Surface | Subject | Contract | Transition | Evidence | Stop |\n'
        '| --- | --- | --- | --- | --- | --- |\n'
        '| rules | repo.policy | rules/README.md | rule edit -> guide check | '
        'di-effect control-plane check guide | missing contract |\n'
        '<!-- repoos:surface-coverage:end -->\n'
    )

    with patch.object(module, 'load_repo_ontology_strict', return_value=ontology):
        issues = module._check_rules_root_coverage_matrix(  # noqa: SLF001
            root=Path('/repo'),
            text=text,
        )

    assert issues == [
        "rules/README.md#Coverage Contract row for surface 'rules' drifted: expected "
        "('rules', 'repo.kernel', 'rules/README.md', 'rule edit -> guide check', "
        "'di-effect control-plane check guide', 'missing contract'), found "
        "('rules', 'repo.policy', 'rules/README.md', 'rule edit -> guide check', "
        "'di-effect control-plane check guide', 'missing contract')"
    ]


def test_classified_rule_paths_include_base_surfaces_and_contract_globs() -> None:
    policy = _rule_policy('rules/agents/directives/active.md', 'rules/guidelines.md')

    classified = module._classified_rule_paths(  # noqa: SLF001
        rule_contract_paths=('rules/guidelines/decision/quick-reference.md',),
        policy=policy,
    )

    assert classified == frozenset(
        {
            'rules/README.md',
            'rules/agents/agents.md',
            'rules/agents/directives/active.md',
            'rules/guidelines.md',
            'rules/guidelines/decision/quick-reference.md',
        }
    )


def test_rule_classification_overlap_reports_policy_gap() -> None:
    memberships = module._rule_classification_memberships(  # noqa: SLF001
        rule_contract_paths=('rules/guidelines/decision/quick-reference.md',),
        policy=_rule_policy('rules/agents/agents.md'),
    )

    issues = module._collect_rule_classification_overlap_issues(memberships)  # noqa: SLF001

    assert issues == [
        'rules/agents/agents.md: rules Markdown has overlapping agent guide contract '
        "classifications ['base entrypoint', 'rule_surface']; keep each rules document in "
        'exactly one of base entrypoint, rule_surface, or rule_contract'
    ]


def test_base_agent_guide_contract_preserves_contract_marker_checks() -> None:
    policy = TestNamespace(
        ROOT_AGENTS_REQUIRED_SECTIONS=(),
        ROOT_AGENTS_CANONICAL_SURFACES=(),
        ROOT_AGENTS_OPERATING_RULE_MARKERS=(),
        RULES_ROOT_REQUIRED_SECTIONS=(),
        RULES_ROOT_AUTHORITY_ORDER=(),
        RULES_ROOT_ENTRY_POINTS=(),
        RULES_ROOT_TAO_ALIGNMENT_MARKERS=(),
        RULES_ROOT_RULE_KERNEL_FIELDS=('Authority', 'Trigger'),
        RULES_ROOT_COVERAGE_AXES=(),
        RULES_ROOT_COVERAGE_SURFACE_MARKERS=(),
        AGENT_GUIDE_REQUIRED_SECTIONS=(),
        AGENT_GUIDE_AUTHORITY_ORDER=(),
        AGENT_GUIDE_REQUIRED_READING=(),
        AGENT_GUIDE_EXECUTION_MARKERS=(),
        AGENT_GUIDE_REPORTING_MARKERS=(),
        AGENT_GUIDE_MAX_HEADING_LEVEL=2,
    )

    contracts = module._base_document_contracts(policy)  # noqa: SLF001
    agent_guide_contract = next(
        contract for contract in contracts if contract.rel_path == 'rules/agents/agents.md'
    )

    assert agent_guide_contract.section_markers == (('Contract', ('Authority', 'Trigger')),)
    assert agent_guide_contract.max_heading_level == 2


def test_reference_rule_contract_requires_marker_in_contract_section() -> None:
    policy = TestNamespace(
        RULES_ROOT_RULE_KERNEL_FIELDS=(),
        RULE_CONTRACT_FIELDS=('Authority', 'Trigger'),
        RULE_CONTRACT_REFERENCE_MARKERS=('reference-only',),
        RULE_CONTRACT_MAX_HEADING_LEVEL=3,
        RULE_CONTRACT_REFERENCE_PATH_GLOBS=('rules/guidelines/reference/*.md',),
    )

    (contract,) = module._rule_contract_document_contracts(  # noqa: SLF001
        policy,
        ('rules/guidelines/reference/example.md',),
    )
    issues = module._collect_document_contract_issues(  # noqa: SLF001
        root=Path('/repo'),
        contract=contract,
        text=(
            '# Example\n\n'
            '## Contract\n\n'
            '| Field | Resolution |\n'
            '| --- | --- |\n'
            '| Authority | Owner |\n'
            '| Trigger | Lookup needed |\n\n'
            '## Notes\n\n'
            'This prose mentions reference-only outside the contract.\n'
        ),
    )

    assert contract.section_markers == (('Contract', ('Authority', 'Trigger', 'reference-only')),)
    assert contract.markers == ()
    assert issues == [
        "rules/guidelines/reference/example.md#Contract missing required marker 'reference-only'"
    ]


def test_unclassified_rule_document_reports_policy_gap() -> None:
    issues = module._collect_unclassified_rule_document_issues(  # noqa: SLF001
        (
            'rules/README.md',
            'rules/agents/agents.md',
            'rules/guidelines/decision/quick-reference.md',
            'rules/unknown.md',
            'docs/unknown.md',
        ),
        classified_rule_paths=frozenset(
            {
                'rules/README.md',
                'rules/agents/agents.md',
                'rules/guidelines/decision/quick-reference.md',
            }
        ),
    )

    assert issues == [
        'rules/unknown.md: rules Markdown is not classified by the agent guide contract policy; '
        'add it to rule_surfaces or rule_contracts.path_globs, or remove the ungoverned rule '
        'surface'
    ]


def test_guideline_taxonomy_reports_unclassified_split_document() -> None:
    issues = taxonomy_module.collect_guideline_taxonomy_issues(
        visible_paths=(
            'rules/guidelines/README.md',
            'rules/guidelines/decision/quick-reference.md',
            'rules/guidelines/unknown.md',
        ),
        documents={},
        policy=_guideline_policy(),
    )

    assert (
        'rules/guidelines/unknown.md: guideline document is not classified by '
        'guideline_taxonomy; add it to index_paths, decision_paths, metadata_paths, or '
        'reference_paths'
    ) in issues


def test_guideline_taxonomy_reports_overlap_and_bundle_order() -> None:
    issues = taxonomy_module.collect_guideline_taxonomy_issues(
        visible_paths=(
            'rules/guidelines/README.md',
            'rules/guidelines/decision/quick-reference.md',
            'rules/guidelines/metadata/document-metadata.md',
            'rules/guidelines/reference/glossary.md',
        ),
        documents={},
        policy=_guideline_policy(
            GUIDELINE_METADATA_PATHS=('rules/guidelines/decision/quick-reference.md',),
            GUIDELINE_BUNDLE_SOURCE_PATHS=('rules/guidelines/metadata/document-metadata.md',),
        ),
    )

    assert (
        'rules/guidelines/decision/quick-reference.md: guideline document has overlapping '
        "guideline_taxonomy categories ['decision', 'metadata']; keep each guideline split "
        'document in exactly one category'
    ) in issues
    assert (
        'guideline_taxonomy.bundle_order must equal decision_paths + reference_paths + '
        "metadata_paths: expected ['rules/guidelines/decision/quick-reference.md', "
        "'rules/guidelines/reference/glossary.md', 'rules/guidelines/decision/quick-reference.md'], "
        "found ['rules/guidelines/metadata/document-metadata.md']"
    ) in issues
    assert (
        'rules/guidelines/decision/quick-reference.md: guideline metadata document must live '
        'under rules/guidelines/metadata/ to mirror guideline_taxonomy physical categories'
    ) in issues


def test_guideline_taxonomy_reports_physical_category_drift() -> None:
    issues = taxonomy_module.collect_guideline_taxonomy_issues(
        visible_paths=(
            'rules/guidelines/README.md',
            'rules/guidelines/quick_reference.md',
            'rules/guidelines/reference/glossary.md',
            'rules/guidelines/appendices/legacy_table.md',
        ),
        documents={},
        policy=_guideline_policy(
            GUIDELINE_DECISION_PATHS=('rules/guidelines/quick_reference.md',),
            GUIDELINE_BUNDLE_SOURCE_PATHS=(
                'rules/guidelines/quick_reference.md',
                'rules/guidelines/reference/glossary.md',
                'rules/guidelines/metadata/document-metadata.md',
            ),
            GUIDELINE_ROUTE_STEPS=(
                TestNamespace(step='Decide', paths=('rules/guidelines/quick_reference.md',)),
                TestNamespace(step='Lookup', paths=('rules/guidelines/reference/glossary.md',)),
            ),
        ),
    )

    assert (
        'rules/guidelines/quick_reference.md: guideline decision document must live under '
        'rules/guidelines/decision/ to mirror guideline_taxonomy physical categories'
    ) in issues
    assert (
        'rules/guidelines/quick_reference.md: active guideline path segment '
        "'quick_reference.md' must use kebab-case instead of underscore-based historical names"
    ) in issues
    assert (
        'rules/guidelines/appendices/legacy_table.md: legacy rules/guidelines/appendices/ path '
        'is not an active guideline surface; use rules/guidelines/reference/'
    ) in issues


def test_guideline_taxonomy_reports_route_steps_outside_decision_material() -> None:
    issues = taxonomy_module.collect_guideline_taxonomy_issues(
        visible_paths=(
            'rules/guidelines/README.md',
            'rules/guidelines/decision/quick-reference.md',
            'rules/guidelines/metadata/document-metadata.md',
            'rules/guidelines/reference/glossary.md',
        ),
        documents={},
        policy=_guideline_policy(
            GUIDELINE_ROUTE_STEPS=(
                TestNamespace(step='Index', paths=('rules/guidelines/README.md',)),
                TestNamespace(step='Missing', paths=('rules/guidelines/missing.md',)),
            ),
        ),
    )

    assert (
        'rules/guidelines/missing.md: guideline route step targets a path outside '
        'guideline_taxonomy; add the path to the taxonomy or remove it from route_steps'
    ) in issues
    assert (
        'rules/guidelines/README.md: guideline route step must point to decision or reference '
        'material; entrypoint, index, and metadata files cannot own the decision route'
    ) in issues


def test_guideline_taxonomy_reports_non_mece_route_shape() -> None:
    issues = taxonomy_module.collect_guideline_taxonomy_issues(
        visible_paths=(
            'rules/guidelines/README.md',
            'rules/guidelines/decision/quick-reference.md',
            'rules/guidelines/metadata/document-metadata.md',
            'rules/guidelines/reference/glossary.md',
        ),
        documents={},
        policy=_guideline_policy(
            GUIDELINE_DECISION_PATHS=(
                'rules/guidelines/decision/quick-reference.md',
                'rules/guidelines/decision/decision-lookup.md',
            ),
            GUIDELINE_BUNDLE_SOURCE_PATHS=(
                'rules/guidelines/decision/quick-reference.md',
                'rules/guidelines/decision/decision-lookup.md',
                'rules/guidelines/reference/glossary.md',
                'rules/guidelines/metadata/document-metadata.md',
            ),
            GUIDELINE_ROUTE_STEPS=(
                TestNamespace(
                    step='Decide',
                    paths=('rules/guidelines/decision/quick-reference.md',),
                ),
                TestNamespace(
                    step='Decide',
                    paths=(
                        'rules/guidelines/decision/quick-reference.md',
                        'rules/guidelines/reference/glossary.md',
                    ),
                ),
            ),
        ),
    )

    assert (
        "guideline route step 'Decide' is declared more than once; keep activation route steps "
        'mutually exclusive'
    ) in issues
    assert (
        "rules/guidelines/decision/quick-reference.md: guideline route target appears in both 'Decide' "
        "and 'Decide'; keep each route target in exactly one step"
    ) in issues
    assert (
        'rules/guidelines/decision/decision-lookup.md: guideline decision document is missing from '
        'guideline route_steps; route every decision page exactly once before exposing it '
        'through the taxonomy'
    ) in issues


def test_guideline_taxonomy_reports_line_limit() -> None:
    issues = taxonomy_module.collect_guideline_taxonomy_issues(
        visible_paths=(
            'rules/guidelines/README.md',
            'rules/guidelines/decision/quick-reference.md',
            'rules/guidelines/metadata/document-metadata.md',
            'rules/guidelines/reference/glossary.md',
        ),
        documents={
            'rules/guidelines/decision/quick-reference.md': '1\n2\n3\n4\n5\n6\n',
        },
        policy=_guideline_policy(),
    )

    assert issues == [
        'rules/guidelines/decision/quick-reference.md: guideline decision document has 6 lines; '
        'max is 5. Split reference data, compact prose, or move facts to the owning SSOT'
    ]


def test_agent_rules_taxonomy_reports_unclassified_support_document() -> None:
    issues = agent_rules_module.collect_agent_rules_taxonomy_issues(
        visible_paths=(
            'rules/agents/agents.md',
            'rules/agents/protocol/autonomy.md',
            'rules/agents/directives/active.md',
            'rules/agents/notes.md',
        ),
        documents={},
        policy=_agent_rules_policy(),
    )

    assert (
        'rules/agents/notes.md: agent rule document is not classified by '
        'agent_rules_taxonomy; add it to entrypoint_paths, protocol_paths, or directive_paths'
    ) in issues
    assert (
        'rules/agents/notes.md: support agent rule documents must live under '
        'rules/agents/protocol/ or rules/agents/directives/; keep only declared entrypoints '
        'directly under rules/agents/'
    ) in issues


def test_agent_rules_taxonomy_reports_overlap_and_physical_drift() -> None:
    issues = agent_rules_module.collect_agent_rules_taxonomy_issues(
        visible_paths=(
            'rules/agents/agents.md',
            'rules/agents/directives/active.md',
        ),
        documents={},
        policy=_agent_rules_policy(
            AGENT_RULES_PROTOCOL_PATHS=('rules/agents/directives/active.md',),
            AGENT_RULES_DIRECTIVE_PATHS=('rules/agents/directives/active.md',),
        ),
    )

    assert (
        'rules/agents/directives/active.md: agent rule document has overlapping '
        "agent_rules_taxonomy categories ['protocol', 'directive']; keep each agent rule "
        'document in exactly one category'
    ) in issues
    assert (
        'rules/agents/directives/active.md: agent rule protocol document must live under '
        'rules/agents/protocol/ to mirror agent_rules_taxonomy physical categories'
    ) in issues


def test_agent_rules_taxonomy_reports_line_limit() -> None:
    issues = agent_rules_module.collect_agent_rules_taxonomy_issues(
        visible_paths=(
            'rules/agents/agents.md',
            'rules/agents/protocol/autonomy.md',
            'rules/agents/directives/active.md',
        ),
        documents={
            'rules/agents/protocol/autonomy.md': '1\n2\n3\n4\n5\n6\n',
        },
        policy=_agent_rules_policy(),
    )

    assert issues == [
        'rules/agents/protocol/autonomy.md: agent rule protocol document has 6 lines; '
        'max is 5. Split protocol detail, compact prose, or move facts to the owning SSOT'
    ]


def test_aiassistant_rules_taxonomy_reports_unclassified_projection() -> None:
    issues = aiassistant_rules_module.collect_aiassistant_rules_taxonomy_issues(
        visible_paths=(
            '.aiassistant/rules/README.md',
            '.aiassistant/rules/repo-baseline.md',
            '.aiassistant/rules/unknown.md',
        ),
        documents={},
        policy=_aiassistant_rules_policy(),
    )

    assert (
        '.aiassistant/rules/unknown.md: AI Assistant rule document is not classified by '
        'aiassistant_rules_taxonomy; add it to index_paths, baseline_paths, review_paths, '
        'or scoped_paths'
    ) in issues


def test_aiassistant_rules_taxonomy_reports_overlap_and_missing_projection() -> None:
    issues = aiassistant_rules_module.collect_aiassistant_rules_taxonomy_issues(
        visible_paths=(
            '.aiassistant/rules/README.md',
            '.aiassistant/rules/self-review.md',
        ),
        documents={},
        policy=_aiassistant_rules_policy(
            AIASSISTANT_RULES_REVIEW_PATHS=('.aiassistant/rules/README.md',),
        ),
    )

    assert (
        '.aiassistant/rules/README.md: AI Assistant rule document has overlapping '
        "aiassistant_rules_taxonomy categories ['index', 'review']; keep each host rule "
        'projection in exactly one category'
    ) in issues
    assert (
        '.aiassistant/rules/repo-baseline.md: aiassistant_rules_taxonomy declares a missing '
        'AI Assistant rule document'
    ) in issues


def test_aiassistant_rules_taxonomy_reports_wrapper_shape_drift() -> None:
    retired_python_marker = 'py' + '36'
    issues = aiassistant_rules_module.collect_aiassistant_rules_taxonomy_issues(
        visible_paths=('.aiassistant/rules/python-implementation.md',),
        documents={
            '.aiassistant/rules/python-implementation.md': (
                '---\napply: by-pattern\n---\n'
                '# Python\n\n'
                'This file says to Preserve removed-runtime compatibility and '
                f'{retired_python_marker} guidance.\n'
            ),
        },
        policy=_aiassistant_rules_policy(),
    )

    assert (
        '.aiassistant/rules/python-implementation.md: AI Assistant rule frontmatter must declare '
        'apply: always'
    ) in issues
    assert (
        '.aiassistant/rules/python-implementation.md: AI Assistant rule projection missing marker '
        "'thin adapter'"
    ) in issues
    assert (
        '.aiassistant/rules/python-implementation.md: AI Assistant rule projection missing marker '
        "'AGENTS.md'"
    ) in issues
    assert (
        '.aiassistant/rules/python-implementation.md: AI Assistant rule projection contains '
        "retired marker 'Preserve removed-runtime compatibility'"
    ) in issues
    assert (
        '.aiassistant/rules/python-implementation.md:6 contains retired Python compatibility '
        'guidance; use the active Python 3.12 floor'
    ) in issues


def test_aiassistant_rules_taxonomy_reports_line_limit() -> None:
    issues = aiassistant_rules_module.collect_aiassistant_rules_taxonomy_issues(
        visible_paths=('.aiassistant/rules/python-implementation.md',),
        documents={
            '.aiassistant/rules/python-implementation.md': (
                '---\napply: always\n---\n'
                '# Python\n\n'
                'This thin adapter points to AGENTS.md.\n'
                '1\n2\n3\n'
            ),
        },
        policy=_aiassistant_rules_policy(
            AIASSISTANT_RULES_INDEX_PATHS=(),
            AIASSISTANT_RULES_BASELINE_PATHS=(),
            AIASSISTANT_RULES_REVIEW_PATHS=(),
            AIASSISTANT_RULES_SCOPED_PATHS=('.aiassistant/rules/python-implementation.md',),
        ),
    )

    assert issues == [
        '.aiassistant/rules/python-implementation.md: AI Assistant rule scoped document has 9 lines; '
        'max is 5. Keep host wrappers thin and move durable truth to the canonical repo surface'
    ]


def test_collect_semantic_reference_label_issues_uses_markdown_policy() -> None:
    policy = ReferenceLabelPolicy(
        generic_labels=frozenset({'placeholder'}),
        suggested_role_labels=('authority',),
        archive_path_segments=frozenset({'archive'}),
    )
    documents = {
        'rules/example.md': (
            '# Example\n\n## Contract\n\nUse ([placeholder][ref-1]) for the owner.\n'
        )
    }

    issues = module._collect_semantic_reference_label_issues(  # noqa: SLF001
        documents,
        policy,
    )

    assert issues == ['rules/example.md:5: replace generic link label "placeholder"']


def test_collect_semantic_reference_label_issues_rejects_generic_reference_keys() -> None:
    policy = ReferenceLabelPolicy(
        generic_labels=frozenset({'source'}),
        suggested_role_labels=('authority',),
        archive_path_segments=frozenset({'archive'}),
        generic_definition_label_patterns=(module.re.compile(r'^ref-[0-9]+$'),),
        semantic_definition_label_path_globs=('rules/**/*.md',),
        semantic_definition_label_prefixes=('runbook',),
    )
    documents = {
        'rules/example.md': (
            '# Example\n\n## Contract\n\nUse [Runbook][ref-1] for proof.\n\n[ref-1]: runbook.md\n'
        )
    }

    issues = module._collect_semantic_reference_label_issues(  # noqa: SLF001
        documents,
        policy,
    )

    assert issues == [
        'rules/example.md:5: replace generic reference key "ref-1"',
        'rules/example.md:7: replace generic reference key "ref-1"',
    ]


def test_collect_semantic_reference_label_issues_rejects_non_semantic_reference_keys() -> None:
    policy = ReferenceLabelPolicy(
        generic_labels=frozenset({'source'}),
        suggested_role_labels=('authority',),
        archive_path_segments=frozenset({'archive'}),
        generic_definition_label_patterns=(module.re.compile(r'^ref-[0-9]+$'),),
        semantic_definition_label_path_globs=('rules/**/*.md',),
        semantic_definition_label_prefixes=('policy',),
    )
    documents = {
        'rules/example.md': (
            '# Example\n\n## Contract\n\nUse [Policy][policy] for proof.\n\n[policy]: policy.toml\n'
        )
    }

    issues = module._collect_semantic_reference_label_issues(  # noqa: SLF001
        documents,
        policy,
    )

    assert issues == [
        'rules/example.md:5: replace non-semantic reference key "policy" with "<prefix>-<meaning>"',
        'rules/example.md:7: replace non-semantic reference key "policy" with "<prefix>-<meaning>"',
    ]


def test_collect_semantic_reference_label_issues_rejects_noncanonical_target_labels() -> None:
    policy = ReferenceLabelPolicy(
        generic_labels=frozenset({'source'}),
        suggested_role_labels=('authority',),
        archive_path_segments=frozenset({'archive'}),
        canonical_target_label_path_globs=('skills/README.md',),
        canonical_target_labels=(
            CanonicalTargetLabel(
                target_path='system/tao.md',
                labels=('Tao source text',),
            ),
        ),
    )
    documents = {
        'skills/README.md': ('# Skills\n\nUse [system/tao.md](../system/tao.md) for activation.\n'),
    }

    issues = module._collect_semantic_reference_label_issues(  # noqa: SLF001
        documents,
        policy,
    )

    assert issues == [
        'skills/README.md:3: replace link label "system/tao.md" for target "system/tao.md" '
        'with "Tao source text"',
    ]


def test_render_rules_root_coverage_matrix_projects_repo_ontology() -> None:
    ontology = _ontology(
        _coverage('rules', transition='OpenSpec change -> task/* worktree'),
    )

    with patch.object(module, 'load_repo_ontology_strict', return_value=ontology):
        rendered = module._render_rules_root_coverage_matrix(Path('/repo'))  # noqa: SLF001

    assert '<!-- repoos:surface-coverage:start -->' in rendered
    assert (
        '| rules | repo.kernel | rules/README.md | OpenSpec change -> task/\\* worktree |'
        in rendered
    )
    assert '<!-- repoos:surface-coverage:end -->' in rendered
