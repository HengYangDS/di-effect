"""Tests for agent guide contract policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.governance.agent_guide as agent_guide_contract_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    policy = agent_guide_contract_policy.load_agent_guide_contract_policy()
    assert 'Canonical Surfaces' in policy.ROOT_AGENTS_REQUIRED_SECTIONS
    assert 'system/tao.md' in policy.ROOT_AGENTS_CANONICAL_SURFACES
    assert 'rules/agents/agents.md' in policy.ROOT_AGENTS_CANONICAL_SURFACES
    assert 'Rule Kernel' in policy.RULES_ROOT_REQUIRED_SECTIONS
    assert 'Coverage Contract' in policy.RULES_ROOT_REQUIRED_SECTIONS
    assert 'Header Grammar' in policy.RULES_ROOT_REQUIRED_SECTIONS
    assert (
        'tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve'
        in policy.RULES_ROOT_TAO_ALIGNMENT_MARKERS
    )
    assert policy.RULES_ROOT_RULE_KERNEL_FIELDS == (
        'Authority',
        'Trigger',
        'Action',
        'Evidence',
        'Stop',
    )
    assert policy.RULES_ROOT_COVERAGE_AXES == (
        'Subject',
        'Contract',
        'Transition',
        'Evidence',
        'Stop',
    )
    assert policy.RULES_ROOT_COVERAGE_TABLE_HEADERS == (
        'Surface',
        'Subject',
        'Contract',
        'Transition',
        'Evidence',
        'Stop',
    )
    assert 'var/system/chronicle.jsonl' in policy.RULES_ROOT_COVERAGE_SURFACE_MARKERS
    assert policy.RULES_ROOT_AUTHORITY_ORDER == (
        'system/tao.md',
        'docs/README.md',
        'docs/adr/adr-index.md',
        'docs/dec/dec-index.md',
        'docs/_meta',
        '.config/tooling/repo',
        'rules/README.md',
    )
    assert policy.RULES_ROOT_AUTHORITY_ROWS[0].label == 'Tao source'
    assert policy.RULES_ROOT_AUTHORITY_ROWS[0].paths == ('system/tao.md',)
    assert policy.RULES_ROOT_AUTHORITY_ROWS[0].path_labels == ('Tao source text',)
    assert policy.RULES_ROOT_AUTHORITY_ROWS[2].label == 'Machine policy'
    assert policy.RULES_ROOT_AUTHORITY_ROWS[2].detail == 'tracked schemas/manifests'
    assert policy.RULES_ROOT_AUTHORITY_ROWS[2].path_labels == (
        'Doc metadata',
        'Repo policy',
    )
    assert policy.RULES_ROOT_RULE_KERNEL_ROWS[0].field == 'Authority'
    assert 'owns the fact' in policy.RULES_ROOT_RULE_KERNEL_ROWS[0].requirement
    assert policy.RULES_ROOT_COVERAGE_AXIS_ROWS[0].axis == 'Subject'
    assert 'semantic subject owns' in policy.RULES_ROOT_COVERAGE_AXIS_ROWS[0].required_resolution
    assert policy.RULES_ROOT_HEADER_GRAMMAR_ROWS[-1].level == 'Table'
    assert 'Closed taxonomy' in policy.RULES_ROOT_HEADER_GRAMMAR_ROWS[-1].meaning
    assert policy.RULES_ROOT_PLACEMENT_ROWS[0].surface_path == 'rules/agents/agents.md'
    assert policy.RULES_ROOT_PLACEMENT_ROWS[-1].surface_path == '.config/tooling/repo'
    assert policy.RULES_ROOT_ENTRY_POINT_ROWS[0].audience == 'Agents'
    assert policy.RULES_ROOT_ENTRY_POINT_ROWS[0].surface_path == 'rules/agents/agents.md'
    assert policy.AGENT_GUIDE_MAX_HEADING_LEVEL == 2
    assert 'Resolve the subject' in policy.AGENT_GUIDE_EXECUTION_MARKERS
    assert 'linked task worktree/control plane' in policy.AGENT_GUIDE_EXECUTION_MARKERS
    assert 'stale directive/sync-state' in policy.AGENT_GUIDE_EXECUTION_MARKERS
    assert policy.RULE_SURFACE_CONTRACTS
    assert not any(
        contract.path == 'rules/agents/agents.md' for contract in policy.RULE_SURFACE_CONTRACTS
    )
    assert policy.RULE_SURFACE_CONTRACTS[0].path == 'rules/agents/protocol/autonomy.md'
    assert 'Contract' in policy.RULE_SURFACE_CONTRACTS[0].sections
    assert policy.RULE_SURFACE_CONTRACTS[0].max_heading_level == 2
    assert policy.RULE_CONTRACT_PATH_GLOBS == (
        'rules/guidelines/*.md',
        'rules/guidelines/decision/*.md',
        'rules/guidelines/metadata/*.md',
        'rules/guidelines/reference/*.md',
    )
    assert policy.RULE_CONTRACT_REFERENCE_PATH_GLOBS == ('rules/guidelines/reference/*.md',)
    assert policy.RULE_CONTRACT_MAX_HEADING_LEVEL == 3
    assert policy.RULE_CONTRACT_ALL_RULES_MAX_HEADING_LEVEL == 3
    assert policy.RULE_CONTRACT_DISALLOWED_PATH_PREFIXES == ('rules/lint/baselines/',)
    assert policy.RULE_CONTRACT_FIELDS == (
        'Authority',
        'Trigger',
        'Action',
        'Evidence',
        'Stop',
    )
    assert policy.RULE_CONTRACT_REFERENCE_MARKERS == ('reference-only',)
    assert policy.GUIDELINE_ENTRYPOINT_PATH == 'rules/guidelines.md'
    assert policy.GUIDELINE_INDEX_PATHS == (
        'rules/guidelines/README.md',
        'rules/guidelines/reference/README.md',
    )
    assert policy.GUIDELINE_DECISION_PATHS == (
        'rules/guidelines/decision/scope-boundary.md',
        'rules/guidelines/decision/quick-reference.md',
        'rules/guidelines/decision/decision-lookup.md',
        'rules/guidelines/decision/implementation-reference.md',
        'rules/guidelines/decision/context-rationale.md',
        'rules/guidelines/decision/advanced-topics.md',
        'rules/guidelines/decision/quality-assurance.md',
    )
    assert policy.GUIDELINE_METADATA_PATHS == ('rules/guidelines/metadata/document-metadata.md',)
    assert policy.GUIDELINE_REFERENCE_PATHS == (
        'rules/guidelines/reference/python-portability-matrix.md',
        'rules/guidelines/reference/artifact-paths.md',
        'rules/guidelines/reference/operational-flags-and-commands.md',
        'rules/guidelines/reference/ssot-reference-map.md',
        'rules/guidelines/reference/project-example-snippets.md',
        'rules/guidelines/reference/full-decision-matrix-reference.md',
        'rules/guidelines/reference/glossary.md',
    )
    assert (
        *policy.GUIDELINE_DECISION_PATHS,
        *policy.GUIDELINE_REFERENCE_PATHS,
        *policy.GUIDELINE_METADATA_PATHS,
    ) == policy.GUIDELINE_BUNDLE_SOURCE_PATHS
    assert policy.GUIDELINE_MAX_INDEX_LINES == 80
    assert policy.GUIDELINE_MAX_DECISION_LINES == 220
    assert policy.GUIDELINE_MAX_METADATA_LINES == 80
    assert policy.GUIDELINE_MAX_REFERENCE_LINES == 240
    assert policy.GUIDELINE_ROUTE_STEPS[0].step == 'Place'
    assert policy.GUIDELINE_ROUTE_STEPS[0].paths == ('rules/guidelines/decision/scope-boundary.md',)
    assert policy.GUIDELINE_ROUTE_STEPS[0].use_when == 'Before editing a governed surface.'
    assert policy.GUIDELINE_ROUTE_STEPS[-1].step == 'Lookup'
    assert policy.GUIDELINE_ROUTE_STEPS[-1].paths == (
        'rules/guidelines/reference/full-decision-matrix-reference.md',
    )
    assert policy.GUIDELINE_ROLE_ROWS[0].name == 'Entry'
    assert policy.GUIDELINE_ROLE_ROWS[0].surface_path == 'rules/guidelines.md'
    assert policy.GUIDELINE_ROLE_ROWS[1].surface_path == 'rules/guidelines/'
    assert policy.GUIDELINE_ROLE_ROWS[2].surface_path == 'rules/guidelines/decision/'
    assert policy.GUIDELINE_ROLE_ROWS[3].surface_path == 'rules/guidelines/reference/'
    assert policy.GUIDELINE_ROLE_ROWS[-1].name == 'Metadata'
    assert (
        policy.GUIDELINE_ROLE_ROWS[-1].surface_path
        == 'rules/guidelines/metadata/document-metadata.md'
    )
    assert (
        'Do not add executable-surface alias shells such as `from x import y as main` or '
        '`main = run_y`; import and call the canonical callable directly.'
        in policy.ROOT_AGENTS_OPERATING_RULE_MARKERS
    )
    assert (
        'Public `di-effect ...` changed-scope workflows auto-frontload working-tree governance '
        'facts, active skills, and phase obligations, including untracked files. Outside that '
        'command plane, resolve them explicitly with `di-effect control-plane check skill-activation '
        '--working-tree-scope` or `di-effect control-plane check skill-activation [<paths> ...]`; when '
        'a contract matches, follow its pre-read, in-flight, and closeout requirements.'
        in policy.AGENT_GUIDE_EXECUTION_MARKERS
    )
    assert 'system/tao.md' in policy.AGENT_GUIDE_AUTHORITY_ORDER
    assert policy.AGENT_GUIDE_AUTHORITY_ROWS[0].label == 'Tao'
    assert policy.AGENT_GUIDE_AUTHORITY_ROWS[0].path_labels == ('Tao source text',)
    assert 'system/tao.md' in policy.AGENT_GUIDE_REQUIRED_READING
    assert policy.AGENT_GUIDE_REQUIRED_READING_ROWS[0].label == 'Tao source text'
    assert 'rules/README.md' in policy.AGENT_GUIDE_REQUIRED_READING
    assert 'Make session output state-sensitive' in policy.AGENT_GUIDE_REPORTING_MARKERS
    assert not any(
        marker.startswith('Ensure each response includes')
        for marker in policy.AGENT_GUIDE_REPORTING_MARKERS
    )
    assert policy.AGENT_PROTOCOL_SURFACE_EXACT_PATHS == (
        'AGENTS.md',
        'docs/_meta/agent_manifest.json',
    )
    assert policy.AGENT_PROTOCOL_SURFACE_PREFIX_PATHS == (
        'rules/agents/',
        'docs/_meta/agent_directives/',
    )
    assert policy.AGENT_PROTOCOL_SURFACE_GLOB_PATHS == (
        'skills/*/agents/interface.yaml',
        'skills/*/agents/interface.yaml.meta.toml',
    )
    assert policy.AGENT_RULES_ENTRYPOINT_PATHS == ('rules/agents/agents.md',)
    assert policy.AGENT_RULES_PROTOCOL_PATHS == (
        'rules/agents/protocol/autonomy.md',
        'rules/agents/protocol/coordination.md',
    )
    assert policy.AGENT_RULES_DIRECTIVE_PATHS == ('rules/agents/directives/active.md',)
    assert policy.AGENT_RULES_MAX_ENTRYPOINT_LINES == 240
    assert policy.AGENT_RULES_MAX_PROTOCOL_LINES == 420
    assert policy.AGENT_RULES_MAX_DIRECTIVE_LINES == 180
    assert policy.AGENT_RULES_ROLE_ROWS[0].name == 'Entry'
    assert policy.AGENT_RULES_ROLE_ROWS[0].surface_path == 'rules/agents/agents.md'
    assert policy.AGENT_RULES_ROLE_ROWS[1].surface_path == 'rules/agents/protocol/'
    assert policy.AGENT_RULES_ROLE_ROWS[2].surface_path == 'rules/agents/directives/'
    assert policy.AIASSISTANT_RULES_INDEX_PATHS == ('.aiassistant/rules/README.md',)
    assert policy.AIASSISTANT_RULES_BASELINE_PATHS == ('.aiassistant/rules/repo-baseline.md',)
    assert policy.AIASSISTANT_RULES_REVIEW_PATHS == ('.aiassistant/rules/self-review.md',)
    assert policy.AIASSISTANT_RULES_SCOPED_PATHS == (
        '.aiassistant/rules/python-implementation.md',
        '.aiassistant/rules/docs-governance.md',
        '.aiassistant/rules/openspec-workflow.md',
        '.aiassistant/rules/mcp-tooling.md',
    )
    assert policy.AIASSISTANT_RULES_MAX_INDEX_LINES == 90
    assert policy.AIASSISTANT_RULES_MAX_BASELINE_LINES == 90
    assert policy.AIASSISTANT_RULES_MAX_REVIEW_LINES == 90
    assert policy.AIASSISTANT_RULES_MAX_SCOPED_LINES == 70
    assert policy.AIASSISTANT_RULES_REQUIRED_MARKERS == ('thin adapter', 'AGENTS.md')
    assert 'Preserve Python 3.6 compatibility' in policy.AIASSISTANT_RULES_FORBIDDEN_MARKERS
    assert policy.AIASSISTANT_RULES_ROLE_ROWS[0].name == 'Index'
    assert policy.AIASSISTANT_RULES_ROLE_ROWS[0].surface_path == '.aiassistant/rules/README.md'
    assert policy.AIASSISTANT_RULES_ROLE_ROWS[-1].name == 'Scoped'
    assert policy.AIASSISTANT_RULES_ROLE_ROWS[-1].surface_path == '.aiassistant/rules/'


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'agent_guide_contract.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[root_agents]',
                'sections = ["Canonical Surfaces"]',
                'canonical_surfaces = ["rules/agents/agents.md"]',
                'operating_rule_markers = ["linked `task/*` worktree"]',
                '',
                '[rules_root]',
                'sections = ["Authority Order", "Rule Kernel", "Coverage Contract"]',
                'tao_alignment_markers = ["tao -> subject"]',
                'coverage_table_headers = ["Surface", "Subject"]',
                'coverage_surface_markers = ["docs/"]',
                '',
                '[[rules_root.authority_rows]]',
                'label = "Docs"',
                'paths = ["docs/README.md"]',
                'path_labels = ["Docs"]',
                '',
                '[[rules_root.rule_kernel_rows]]',
                'field = "Authority"',
                'requirement = "Link owner truth."',
                '',
                '[[rules_root.coverage_axis_rows]]',
                'axis = "Subject"',
                'required_resolution = "Resolve the owner."',
                '',
                '[[rules_root.entry_point_rows]]',
                'audience = "Hosts"',
                'surface_path = "AGENTS.md"',
                '',
                '[agent_guide]',
                'sections = ["Authority Order"]',
                'execution_markers = ["Evidence required"]',
                'reporting_markers = ["Next Steps section"]',
                '',
                '[[agent_guide.authority_rows]]',
                'label = "Docs"',
                'paths = ["docs/README.md"]',
                'path_labels = ["Docs"]',
                '',
                '[[agent_guide.required_reading_rows]]',
                'path = "rules/README.md"',
                'label = "Rules"',
                '',
                '[agent_protocol_surfaces]',
                'exact_paths = ["AGENTS.md"]',
                'prefix_paths = ["rules/agents/"]',
                'glob_paths = ["skills/*/agents/interface.yaml"]',
                '',
                '[[rule_surfaces]]',
                'path = "rules/agents/agents.md"',
                'sections = ["Contract"]',
                'max_heading_level = 2',
                'markers = ["Resolve"]',
            ]
        )
        + '\n',
    )

    monkeypatch.setenv('DI_EFFECT_AGENT_GUIDE_CONTRACT_POLICY_PATH', str(policy_path))
    agent_guide_contract_policy.load_agent_guide_contract_policy.cache_clear()
    module = importlib.reload(agent_guide_contract_policy)
    try:
        policy = module.load_agent_guide_contract_policy()
        assert policy.ROOT_AGENTS_REQUIRED_SECTIONS == ('Canonical Surfaces',)
        assert policy.ROOT_AGENTS_CANONICAL_SURFACES == ('rules/agents/agents.md',)
        assert policy.RULES_ROOT_REQUIRED_SECTIONS == (
            'Authority Order',
            'Rule Kernel',
            'Coverage Contract',
        )
        assert policy.RULES_ROOT_TAO_ALIGNMENT_MARKERS == ('tao -> subject',)
        assert policy.RULES_ROOT_AUTHORITY_ORDER == ('docs/README.md',)
        assert policy.RULES_ROOT_RULE_KERNEL_FIELDS == ('Authority',)
        assert policy.RULES_ROOT_COVERAGE_AXES == ('Subject',)
        assert policy.RULES_ROOT_COVERAGE_TABLE_HEADERS == ('Surface', 'Subject')
        assert policy.RULES_ROOT_COVERAGE_SURFACE_MARKERS == ('docs/',)
        assert policy.RULES_ROOT_ENTRY_POINTS == ('AGENTS.md',)
        assert policy.RULES_ROOT_AUTHORITY_ROWS[0].path_labels == ('Docs',)
        assert policy.RULES_ROOT_RULE_KERNEL_ROWS[0].requirement == 'Link owner truth.'
        assert policy.AGENT_GUIDE_AUTHORITY_ORDER == ('docs/README.md',)
        assert policy.AGENT_GUIDE_AUTHORITY_ROWS[0].label == 'Docs'
        assert policy.AGENT_GUIDE_REQUIRED_READING == ('rules/README.md',)
        assert policy.AGENT_GUIDE_REQUIRED_READING_ROWS[0].label == 'Rules'
        assert policy.AGENT_PROTOCOL_SURFACE_EXACT_PATHS == ('AGENTS.md',)
        assert policy.AGENT_PROTOCOL_SURFACE_PREFIX_PATHS == ('rules/agents/',)
        assert policy.AGENT_PROTOCOL_SURFACE_GLOB_PATHS == ('skills/*/agents/interface.yaml',)
        assert policy.AGENT_RULES_ENTRYPOINT_PATHS == ('rules/agents/agents.md',)
        assert 'rules/agents/protocol/autonomy.md' in policy.AGENT_RULES_PROTOCOL_PATHS
        assert policy.AGENT_RULES_DIRECTIVE_PATHS == ('rules/agents/directives/active.md',)
        assert policy.AGENT_RULES_ROLE_ROWS[0].surface_path == 'rules/agents/agents.md'
        assert policy.RULE_CONTRACT_ALL_RULES_MAX_HEADING_LEVEL == 3
        assert policy.RULE_CONTRACT_DISALLOWED_PATH_PREFIXES == ('rules/lint/baselines/',)
        assert policy.GUIDELINE_ENTRYPOINT_PATH == 'rules/guidelines.md'
        assert policy.GUIDELINE_INDEX_PATHS == (
            'rules/guidelines/README.md',
            'rules/guidelines/reference/README.md',
        )
        assert 'rules/guidelines/decision/quick-reference.md' in policy.GUIDELINE_DECISION_PATHS
        assert (
            *policy.GUIDELINE_DECISION_PATHS,
            *policy.GUIDELINE_REFERENCE_PATHS,
            *policy.GUIDELINE_METADATA_PATHS,
        ) == policy.GUIDELINE_BUNDLE_SOURCE_PATHS
        assert len(policy.RULE_SURFACE_CONTRACTS) == 1
        assert policy.RULE_SURFACE_CONTRACTS[0].path == 'rules/agents/agents.md'
        assert policy.RULE_SURFACE_CONTRACTS[0].sections == ('Contract',)
        assert policy.RULE_SURFACE_CONTRACTS[0].markers == ('Resolve',)
    finally:
        monkeypatch.delenv('DI_EFFECT_AGENT_GUIDE_CONTRACT_POLICY_PATH', raising=False)
        module.load_agent_guide_contract_policy.cache_clear()
        importlib.reload(module)


def test_guideline_route_steps_require_at_least_one_path() -> None:
    with pytest.raises(
        ValueError,
        match=r'guideline_taxonomy\.route_steps\[0\]\.paths must contain at least one path',
    ):
        agent_guide_contract_policy._load_guideline_route_steps(  # noqa: SLF001
            [
                {
                    'step': 'Empty',
                    'paths': [],
                    'use_when': 'This route cannot load any guideline material.',
                }
            ]
        )
