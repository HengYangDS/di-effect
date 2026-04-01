"""Tests for doc integrity gate wiring in scripts.run.doc_checks_plan."""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import doc_checks_plan

# ============================================================================
# Tests
# ============================================================================


def test_build_doc_check_steps_includes_integrity_gates_for_full_docs_scope():
    doc_path = 'docs/guides/reference/spec-workflow.md'

    steps = doc_checks_plan.build_doc_check_steps(
        rel_all=[doc_path],
        rel_docs=[doc_path],
        rel_ssot=[],
        doc_jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        markdown_root='.',
        docs_linkcheck_output=None,
        include_ssot=False,
        include_linkcheck=False,
        path_limited=False,
        ssot_mode='fast',
    )
    by_label = {step['label']: step for step in steps}

    assert by_label['Check doc depth']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.checks.check_doc_depth',
        '--root',
        'docs',
    ]
    assert by_label['Check doc orphans']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.checks.check_doc_orphan',
        '--registry',
        'docs/_meta/registry.toml',
        '--zones',
        'docs',
    ]
    assert by_label['Check active doc/spec links']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.checks.check_active_doc_spec_links',
        doc_path,
    ]


def test_build_doc_check_steps_omits_repo_wide_integrity_gates_for_path_limited_scope():
    doc_path = 'docs/guides/reference/spec-workflow.md'

    steps = doc_checks_plan.build_doc_check_steps(
        rel_all=[doc_path],
        rel_docs=[doc_path],
        rel_ssot=[],
        doc_jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        markdown_root='.',
        docs_linkcheck_output=None,
        include_ssot=False,
        include_linkcheck=False,
        path_limited=True,
        ssot_mode='fast',
    )
    by_label = {step['label']: step for step in steps}

    assert 'Check doc depth' not in by_label
    assert 'Check doc orphans' not in by_label
    assert by_label['Check active doc/spec links']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.checks.check_active_doc_spec_links',
        doc_path,
    ]


def test_build_doc_check_steps_includes_repo_guidance_gates_for_guidance_scope():
    doc_path = 'docs/guides/reference/spec-workflow.md'

    steps = doc_checks_plan.build_doc_check_steps(
        rel_all=[doc_path],
        rel_docs=[doc_path],
        rel_ssot=[],
        doc_jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        markdown_root='.',
        docs_linkcheck_output=None,
        include_ssot=False,
        include_linkcheck=False,
        path_limited=True,
        ssot_mode='fast',
    )
    by_label = {step['label']: step for step in steps}

    assert by_label['Check doc path guidance']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.checks.check_doc_path_guidance',
        doc_path,
    ]
    assert by_label['Check agent backend contract']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.checks.check_agent_backend_contract',
    ]


def test_build_doc_check_steps_includes_agent_guide_contract_for_agent_entrypoint_scope():
    doc_path = 'AGENTS.md'

    steps = doc_checks_plan.build_doc_check_steps(
        rel_all=[doc_path],
        rel_docs=[],
        rel_ssot=[],
        doc_jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        markdown_root='.',
        docs_linkcheck_output=None,
        include_ssot=False,
        include_linkcheck=False,
        path_limited=True,
        ssot_mode='fast',
    )
    by_label = {step['label']: step for step in steps}

    assert by_label['Check agent guide contract']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.checks.check_agent_guide_contract',
    ]


def test_build_doc_check_steps_omits_repo_guidance_gates_for_package_markdown_scope():
    package_doc = 'packages/di-effect-core/README.md'

    steps = doc_checks_plan.build_doc_check_steps(
        rel_all=[package_doc],
        rel_docs=[],
        rel_ssot=[],
        doc_jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        markdown_root='.',
        docs_linkcheck_output=None,
        include_ssot=False,
        include_linkcheck=False,
        path_limited=True,
        ssot_mode='fast',
    )
    by_label = {step['label']: step for step in steps}

    assert 'Check doc path guidance' not in by_label
    assert 'Check agent backend contract' not in by_label
    assert 'Check agent guide contract' not in by_label


def test_build_markdownlint_command_uses_no_globs_literal_paths_when_tool_available():
    command = doc_checks_plan._build_markdownlint_command(
        ['docs/guides/reference/spec-workflow.md']
    )  # noqa: SLF001

    assert command == [
        doc_checks_plan.doc_checks_markdown_lint.sys.executable,
        '-m',
        'scripts.run.doc_checks_markdown_lint',
        '--cache',
        'docs/guides/reference/spec-workflow.md',
    ]


def test_build_markdownlint_command_filters_ignored_generated_targets():
    command = doc_checks_plan._build_markdownlint_command(  # noqa: SLF001
        [
            'docs/_generated/governance_mapping.md',
            'docs/guides/reference/spec-workflow.md',
        ]
    )

    assert 'docs/_generated/governance_mapping.md' not in command
    assert 'docs/guides/reference/spec-workflow.md' in command
